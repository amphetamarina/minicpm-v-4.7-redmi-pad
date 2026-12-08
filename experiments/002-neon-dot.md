# 002 — Widen half precision weights in Arm registers

**Status.** Discarded: the gain was small and changed answers.
**Headline.** Widening half weights in NEON registers saved 0.09 s per request (8.23 → 8.14 s median) and changed six answers.
**Raw results.** [Stock](../results/arm-profile/control.jsonl) · [Candidate](../results/arm-profile/neon.jsonl) · [Sampled candidate symbols](../results/arm-profile/simpleperf-neon.txt)

The background CPU profile pointed to the mixed F16 × F32 dot product. The b12818 SIMD fallback in the source widens 64 weights into a temporary array and calls the float dot kernel. The compiler already folds some of that work into the stock Arm loop. The candidate explicitly widens in NEON registers, accumulates in four F32 vectors and reduces once. Both functions implement a single dot product per call. [Upstream function](https://github.com/ggml-org/llama.cpp/blob/b12818/ggml/src/ggml-cpu/vec.cpp) · [Candidate implementation](arm-kernel/neon-dot.c)

We built a small shared library with Zig 0.16.0's Arm Clang and loaded it only into the experimental six-thread server. Simpleperf attributed 31.51% of user CPU samples to the candidate library, confirming that the server executed it. In the stock sample the corresponding routine received 37.81%. The sampling windows covered different portions of the photo runs. The end-to-end comparison is the relevant timing. [Sampled candidate symbols](../results/arm-profile/simpleperf-neon.txt)

| Median over ten photos | Stock | Candidate |
|---|---:|---:|
| Prompt processing | 6.78 s | 6.56 s |
| Client request | 8.23 s | 8.14 s |
| Correct unordered cards | 17/50 | 17/50 |
| Exact hands | 0/10 | 0/10 |

The first trial saves 0.09 s per request. Six answers changed with the different floating-point reduction order. We retained the code as an optional comparison and moved on to reusing operands across several dot products. [Raw reference](../results/arm-profile/control.jsonl) · [Raw candidate](../results/arm-profile/neon.jsonl)

```sh
experiments/arm-kernel/build.sh neon
python3 benchmark.py photos --photo-temperature 0 --experiment-backend neon
```
