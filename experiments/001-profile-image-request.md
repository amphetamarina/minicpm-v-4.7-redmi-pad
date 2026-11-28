# 001 — Where does the Redmi spend time reading an image?

**Hypothesis.** The largest opportunity is before the first output token. Measure the image encoder, projector and language prefill separately before choosing an operation to specialize for Arm.

## Evidence so far

Medians for the same ten whole-hand photos, temperature zero and a warm MiniCPM-V 4.7 1B server. The reference uses llama.cpp b12818, the Q4 language model and the 336-pixel, 16× vision configuration on the Redmi Pad 2. Each row uses the ten records with temperature zero. Take the median of each timing field independently.

| Configuration | Server prompt processing | Server output generation | Client request |
|---|---:|---:|---:|
| [Six threads](../results/photos.jsonl) | 6.78 s | 1.38 s | 8.24 s |
| [Two threads pinned to A76](../results/photos-affinity.jsonl) | 8.09 s | 1.31 s | 9.48 s |

The aggregate prompt timer does not identify the expensive operation. The whole-photo reference also missed all ten complete hands. Use it to reproduce timing, and use the [isolated-corner control](../results/single-indices.jsonl) to catch recognition regressions.

## Next tablet run

1. Replay the fixed ten photos with six threads, the existing greedy prompt and unchanged weights. Keep cold model load separate. Record end-to-end time and output for each fixture.
2. Add stage timers to the same build for image preprocessing, vision encoding, projection, language prefill and output generation. Compare against the untimed build to estimate instrumentation overhead. Where operations share a graph, record the combined time and inspect a sampled native profile before attributing it to either stage.
3. Take the largest repeatable cost and identify its operator, tensor shape and data type. If it is a quantized matrix multiply, benchmark the shipped kernel against one Arm NEON candidate on identical inputs. If conversion or copying dominates, test eliminating that pass first.
4. Alternate reference and candidate runs after warm-up. Compare per-photo latency, raw outputs and exact unordered hands on both controls. A faster kernel earns a separate experiment entry only as a whole-request improvement with preserved recognition, or as a documented unsuccessful trial.

Status: the archived timings above have been verified. Stage timings and speedup remain unmeasured.
