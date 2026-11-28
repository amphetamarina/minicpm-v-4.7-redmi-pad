# 017 — Review of the Redmi accuracy, scheduling and vision results

## What the earlier tests establish

- **Five-card accuracy.** Experiment 013 verified ten automatically parsed, exact marked hands in ten single-image requests. Packing all five marked indices into a wide image at one-view 448 took 5.96 s median and 6.25 s maximum. Untouched photos scored 8/10 hands and 48/50 cards. The separate four-angle detector/fallback suite scored 4/4 and 20/20 in 5.72 s median, including the overlapping fan. These are fixture results. On the 18 scene inputs, the native and capped 448 policies each identified 16 main subjects and each made five material caption errors. The Hopper portrait went from 18.11 to 7.12 s. [Accuracy and timing](013-redmi-output-and-resolution.md)
- **Workers.** In experiment 014, two A76 workers beat the tested eight-worker configurations on end-to-end rocket latency in every paired round. The closest queued candidate took 5.35 s in vision versus 4.68 s for the two-core source control. The early 1,120-position, 1,152-to-1,152 projections gave each big core 2.81 times the average tile count of a little core. Other projections had different ratios. In an earlier native-448 screen, eight workers with rate 100 recorded 3.52 s in vision versus 3.85 s on two workers. Use experiment 014's conclusion for its tested conditions. [Phase 2](014-redmi-phase-scheduling.md) · [Earlier screen](011-mnn-scheduling.md)
- **Power state.** The same SDK binary reproduced the historical 6.05-to-7.55 s gap when we changed the display and USB stay-awake policy. The active big cluster reported 2.20 GHz under both conditions. A 30% LPDDR clock reduction, and a charging event as the cause, remain unverified. With one consistent time boundary, the historical after-first-token control was 39.08 ms per remaining token. [Controlled crossover](016-redmi-display-state.md)
- **Output-channel blocking.** Every panel width lost each of six pairs, and narrower panels were progressively slower. The per-worker output loop repeats the spatial sweep. The 5/9/18 counts apply to a particular 1,152-output shape. Residency in L1 and linear scaling with DRAM traffic were not measured. [Blocking analysis and repeat counters](015-redmi-vision-cache.md)
- **Prefetch.** The sampled address at 0x24c850 accounts for 22.76% of recorded last-level read-miss events in the original SDK profile. It loads 48 bytes and advances by four times the destination tile width. On a 12-position tile that is the next contiguous 48-byte panel. The weight load advances by 32 bytes. The event attribution cannot establish hardware prefetch coverage, cache pollution or a 2–5% speed ceiling. The short comparison includes L1 keep, L1 streaming and L2 keep weight hints and a next-panel activation hint. [Sampled PCs](../results/mnn-cpu/sample-native-vision.txt) · [Matched instructions](../results/redmi-cache/profile/sdk-dot-loop.txt)

## Two independently checked graph changes

On the tablet, the Q/K/V converter merged 28 triples and a separate checker verified the original weight codes, scales, biases and untouched weight regions. For the rocket image, all 71,680 final embedding values were bit-identical. The packing diagnostic counted 3,696 activation-pack calls in the original graph and 1,232 with fused Q/K/V. Input quantization calls fell from 84 to 28. The callback trace also showed two additional Raster operations. Total Raster time rose from 176.65 to 196.71 ms while time in the Q/K/V convolutions went from 677.92 to 627.33 ms. These diagnostic times include instrumentation. Packing counts do not measure physical DRAM bytes. [Weight validation](../results/redmi-cache/graphs/qkv-validation.txt) · [Packing counts](../results/redmi-cache/graphs/packing-summary.tsv) · [Executed operations](../results/redmi-cache/graphs/operation-comparison.tsv)

The GELU converter recognized all 28 nine-operation expressions. The native ARM82 operation uses an FP16 vector approximation. Combining the operations changes intermediate rounding. Only 136 of 71,680 final embedding values matched bit-for-bit on the rocket. The RMS difference was 0.02628, maximum absolute difference 0.57617 and cosine similarity 0.98937. The greedy caption acquired the word “white.” This shows a real output change. The speed and quality decisions need their own matched comparisons. [Full-tensor comparison](../results/redmi-cache/graphs/embedding-differences.tsv)

## Attention and language prefill

The original graph has 28 separate QK, scale, softmax and probability-times-V chains. Their score/value matmuls appear as 56 While callbacks totaling 605.41 ms per image, with 28 softmax callbacks totaling 287.02 ms. The 1,095 ms figure adds rounded group medians from the original report. That grouping assigns some Raster operations to other named groups, and includes non-attention work in its generic buckets. Across all operator names, the 84 Raster operations feeding the attention matmuls took 84.05 ms. Additional output-projection operations have their own costs. [Original profile regrouped by operator name](../results/redmi-cache/graphs/operation-comparison.tsv)

The exported reshape uses 16 heads of width 72, with a single score scale of 0.11785113 (1/√72). A 1,120-position block therefore has a logical score tensor of 16 × 1,120 × 1,120 per image. Later sites can have fewer positions. The trace does not measure those bytes crossing the DRAM bus. The pinned MNN source accepts [batch, sequence, heads, head dimension] inputs, internally applies that scale and supports unmasked bidirectional attention with kv_cache disabled. Its standard output flattens the heads. A fused replacement must reconnect that output at the post-attention reshape and avoid applying the scale twice. The runtime's flash-attention mode and layout conversion costs must be checked on device before assigning a latency saving.

Prefill took 1.51 s with two workers and 1.03 s with the eight-worker queue in the Phase 2 comparison. The 0.48 s difference measures prefill in those configurations. A separate vision executor is needed to run the two-worker vision graph alongside the eight-worker language backend. Worker affinity, stage samples and complete requests must verify that combination. [Phase 2 paired measurements](../results/redmi-scheduling/paired-vs-source.tsv)

For the short prefetch screen, pass `--review-prefetch` as the fourth argument to the cache build script. Deploy the named libraries in the [prefetch manifest](../results/redmi-cache/prefetch-short.json), with the same companion libraries as the cache control. Generate the plan with `cache/plan.py "$scenes" results/redmi-cache/prefetch-short.json --rounds 2`, then pass it to study.py and verify.py. The forward and reversed order give each candidate one spot on either side of its control. Gains below 3% in this screen do not justify an extended prefetch trial.

## Six matched graph timings on the awake tablet

Each graph ran in six fresh resident processes with one discarded warmup. Each round reversed the preceding order. The baseline median was 6.121 s end to end and 3.885 s in vision. Native GELU took 5.916 s and 3.616 s. Its median **paired** saving was 271 ms in vision and 230 ms end to end, and it beat the control in all six end-to-end pairs. This supports the proposed 250–320 ms vision saving on the rocket. Q/K/V fusion took 6.104 s and 3.855 s, with median paired savings of 27 ms in vision and 12 ms end to end. It won four end-to-end pairs and lost two. The reduced packing work had little effect on complete latency. [All 18 foreground timings](../results/redmi-cache/followup/paired) · [Paired comparisons](../results/redmi-cache/followup/paired-vs-base.tsv)

The first six exploratory requests before the display crossover had unrecorded display state and a large spread in latency. They are archived separately and excluded from these comparisons. [Initial observations](../results/redmi-cache/initial-unmonitored)

## Reproduce the graph checks

Follow the experiment 014 source and SDK setup. Compile the three graph tools on the host with the NDK. Push them to the tablet, then convert the installed visual graph there. The GELU graph reuses the original weight sidecar. The Q/K/V converter creates its own sidecar. Use a new basename for each conversion.

```sh
tools=experiments/mnn/redmi/cache
for tool in fuse-gelu fuse-qkv check-qkv; do
    "$ndkbin/clang++" --target=aarch64-linux-android28 -std=c++17 -O2 \
        -I"$src/schema/current" -I"$src/3rd_party/flatbuffers/include" \
        "$tools/$tool.cpp" -o "$work/$tool"
    adb push "$work/$tool" "$device/"
done
adb shell 'cd /data/local/tmp/poker-mnn/model && export LD_LIBRARY_PATH=../lib &&
    ../fuse-gelu visual.mnn visual-gelu.mnn &&
    ln -s visual.mnn.weight visual-gelu.mnn.weight &&
    ../fuse-qkv visual.mnn visual-qkv.mnn &&
    ../check-qkv visual.mnn visual-qkv.mnn'
bash "$tools/run.sh" "$model" "$scenes" results/redmi-cache/fusion-variants.json "$work/graph-gates"
```

Build `profile/embedding.cpp` with the Android include and link flags used for `vision-ops.cpp` in experiment 015. Run it once per graph on the same image and pull the resulting tensors. Pass them in baseline-first order to `profile/compare-embeddings.py`. To reproduce the packing trace, apply `profile/packing-diagnostic.patch` to the Phase 2 source, rebuild libMNN, and run vision-ops on each graph with `REDMI_PACK_LOG=1`. Capture stderr and stdout separately. The packing report reads gzip-compressed stderr. The attention report reads gzip-compressed operator timings from stdout. Use the regular runtime for all latency decisions.

## Repeat the scheduler test with the screen on

The proposed 2/8/2 schedule runs vision on its own two-thread CPU runtime, uses the eight-worker language backend for prefill, and coalesces decode onto the two big workers. In six paired rounds, it reduced complete latency by 7.68% versus the two-worker control. The existing Phase 2 queue with eight workers for both vision and prefill, and two for decode, won all six end-to-end pairs by a median 20.93%. It reduced vision time by 21.27%. All these requests used the same rebuilt frontend, the same Phase 2 CPU library and the same rocket caption. The original Phase 2 claim cannot be applied across display conditions. [Stage medians](../results/redmi-cache/prefill/stage-medians.tsv) · [Six paired rounds](../results/redmi-cache/prefill/paired-vs-two.tsv)

To reproduce, apply `mnn/redmi/prefill-only.patch` to the experiment 014 scheduling source and rebuild `llm` with the same Android CMake configuration. Deploy its libllm.so as `prefill-lib/libllm.so` alongside links to the four original Phase 2 runtime libraries. The [variant manifest](../results/redmi-cache/prefill-variants.json) enables the separate executor only for the 2/8/2 candidate. Generate the six-round plan with `cache/plan.py`, then run and verify it through `study.py` and `verify.py matrix`. The standalone `verify-workers.sh` accepts `REDMI_BACKEND=prefill-lib` to capture the actual kernel samples and CPU masks.

In the short prefetch screen, the median paired **vision** gains were 0.61% for L1 keep and 0.38% for L1 streaming at +128 bytes on the weights. L2 keep slowed vision by 11.0%, and prefetching the next activation panel slowed it by 3.59%. The two L1 weight hints showed median **whole-request** gains of 3.73% and 3.62% over only two pairs. In the forward round these were 1.22% and 1.30%. In the reverse round the control spent 1.316 s decoding versus 0.969–0.971 s on those hints, while its vision time was within 40 ms. This screen did not establish a reproducible 3% benefit in the targeted vision loop. Neither weight hint was selected and the prefetch test stopped here. [Both rounds and stage measurements](../results/redmi-cache/prefetch) · [Paired percentages](../results/redmi-cache/prefetch/paired-vs-base.tsv)

A separate simpleperf recording checked three warm 2/8/2 requests. All 6,902 cycle samples during vision landed on CPUs 6–7. During prefill up to first text there were 4,409 samples on CPUs 0–5 and 1,261 on CPUs 6–7. After first text, 1,780 of 1,781 samples landed on CPUs 6–7. The single little-core sample is retained. These stage windows give stronger placement evidence than an affinity snapshot taken while the process is starting. [Device filters, thread IDs and per-cluster samples](../results/redmi-cache/prefill-affinity)

## Native attention on the tablet

We converted the 28 bidirectional attention chains. The converter checks the real graph edges, single-consumer intermediates, 16 heads of width 72, key-axis softmax, scale, transpose order and output reshape before replacing a chain. The native Attention takes unscaled Q/K/V, disables the KV cache and supplies a flattened output to the original downstream consumer. This CPU build includes transformer fusion; the existing language configuration supplies attention mode 8 by default. The original weight file is shared by both graphs.

Across six awake pairs the original vision stage took 3.880 s median, and native attention took 3.881 s. The native candidate took **3 ms longer** in the median matched vision pair. The predicted 400–600 ms saving did not appear. Its complete request was 93 ms faster in the median pair, but the generated caption changed and used 24 tokens versus 26. Both captions identified the rocket. The 71,680-value final image embedding had cosine similarity **0.74256** and RMS difference **0.12172**. Keep the original attention path for this configuration. [Android conversion and measured embedding](../results/redmi-cache/attention) · [Paired requests](../results/redmi-cache/attention/paired) · [Six-round results](../results/redmi-cache/attention/paired.tsv)

Build `fuse-attention.cpp` with the same NDK flags as fuse-gelu. On the tablet run `../fuse-attention visual.mnn visual-attention.mnn` in the model directory, then link `visual-attention.mnn.weight` to `visual.mnn.weight`. Use the [two-graph manifest](../results/redmi-cache/attention/variants.json) with the same plan generator and embedding diagnostic as above.
