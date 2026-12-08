# 018 — Separate A76 and A55 vision dot kernels

**Status.** Discarded: both assembly kernels were slower; dispatch was independently verified.
**Headline.** The A76 loop was 1.10% slower end to end and the dual-cluster loop 6.53% slower; the original kernel stayed.
**Raw results.** [Paired rounds](../results/redmi-cache/assembly/paired.tsv) · [Dispatch by cluster](../results/redmi-cache/assembly/dispatch/by-cluster.tsv) · [Embedding comparison](../results/redmi-cache/assembly/embeddings.tsv)

The input is the native 448 rocket PNG on the awake, USB-connected Redmi Pad 2. The MNN 3.6.2 model uses the published eight-bit visual and four-bit language weights. This experiment keeps the same image graph and caption prompt across assembly settings.

## Measured reason to change the kernel

We repeated the simpleperf capture on three configurations. The filters retain three vision encodes per configuration after an excluded warmup. Each measurement sums the sampled addresses across the complete, byte-matched eight-bit kernel.

| Configuration | Vision cycles in the kernel | Instructions per cycle across vision | Last-level read-miss events per image |
|---|---:|---:|---:|
| Two A76 cores, original partition | 60.54% | 1.875 | 257.9 million |
| Two A76 cores, best previously tested output block | 60.40% | 1.873 | 335.1 million |
| Eight-worker queue, original partition | 56.12% | 0.874 | 177.8 million |

The post-blocking kernel exceeded 40% of cycles and vision IPC was below 2.2. The faster eight-worker queue also met both conditions. Its IPC includes work and waiting across two kinds of core. It cannot be interpreted as the IPC of an individual A76. The cache figures count PMU events, with no direct measurement of bytes crossing the memory bus. [Counter reports, filters and input timings](../results/redmi-cache/awake-pmu)

## What the two kernels change

The A76 path processes two four-channel K steps per iteration. It starts the second weight load early and replaces each activation register after both output groups have used it. The original single-step loop handles an odd tail. The A55 path divides the input channel dimension into panels of up to 64 channels. It works on four spatial positions and eight output channels at a time, revisiting the same panel for each of three subtiles. The surrounding MNN code still applies the original bias, group scale, rounding and output store. Short spatial tails retain the original path.

One Android shared library contains both candidates and the original. With REDMI_ASM_MODE=0 it uses the original function pointer; mode 1 selects the new A76 loop on CPUs 6–7, and mode 2 also selects the A55 loop on CPUs 0–5. Selection reads the executing CPU when the eligible GEMM is called. The four-bit language kernels keep their original dispatch. The comparison includes the cost of the extra dispatch in the candidate modes. Its initial numeric check compared all 71,680 final image embedding values on the tablet. Both new modes were bit-identical to the control. [Embedding comparison](../results/redmi-cache/assembly/embeddings.tsv)

## Reproduction

Start from the experiment 014 source with its grammar and scheduling patches, the existing Android CMake build and matching companion libraries. Use an independent source tree for this experiment. The source installer creates both assembly files and connects them to the ARM82 CPU backend. Configure CMake again so the assembly source glob includes both files.

```bash
p=experiments/mnn/redmi
python3 "$p/assembly/prepare.py" "$src"
cmake -S "$src" -B "$build"
cmake --build "$build" --target MNN --parallel 2
"$ndkbin/llvm-strip" --strip-unneeded "$build/OFF/arm64-v8a/libMNN.so" -o "$work/libMNN.so"
adb shell 'cd /data/local/tmp/poker-mnn && mkdir -p asm-lib && cd asm-lib &&
    for f in libllm.so libMNNAudio.so libMNNOpenCV.so libMNN_Express.so; do ln -sf ../phase2-lib/$f $f; done'
adb push "$work/libMNN.so" /data/local/tmp/poker-mnn/asm-lib/
python3 "$p/cache/plan.py" "$scenes" results/redmi-cache/assembly/variants.json > "$work/asm-plan.json"
python3 "$p/study.py" "$model" "$scenes" "$work/asm-plan.json" "$work/asm-pairs"
python3 "$p/verify.py" matrix "$work/asm-plan.json" "$work/asm-pairs"
python3 "$p/paired-rounds.py" "$work/asm-plan.json" "$work/asm-pairs" --control asmStock
```

Use the embedding diagnostic from experiment 017 for each mode. To verify dispatch, run the experiment 015 counters.sh with the queue configuration, REDMI_BACKEND=asm-lib, REDMI_CPUSET=ff, REDMI_ASM_MODE=2 and the pin/split/tile flags from the manifest. Use simpleperf report on the resulting capture with its vision filter, --cpu 0-5 and --cpu 6-7 separately, --sort dso,vaddr_in_file --csv --raw-period --percent-limit 0. Save the two gzip files as 0-5.csv.gz and 6-7.csv.gz. Pass their directory, the deployed library, and the build directory containing Redmi_a55.S.o and Redmi_a76.S.o to assembly/dispatch-report.py. This checks which kernel actually ran in each cluster.

## Timing and independent dispatch check

| Configuration | Rocket vision median | Complete caption median | Median paired change in complete time |
|---|---:|---:|---:|
| Original kernel | 3.058 s | 4.860 s | Reference |
| A76 candidate, original on A55 | 3.102 s | 4.893 s | 1.10% slower |
| A76 and A55 candidates | 3.296 s | 5.124 s | 6.53% slower |

Each setting ran in six separate warmed processes on the same pinned mixed-core schedule. All 18 captions matched. The A76 candidate won two end-to-end pairs. The two-kernel candidate lost all six. In the separate dual-mode PMU capture, the A55 range accounted for 51.47 billion sampled-period cycles on CPUs 0–5 and zero on CPUs 6–7. The A76 range accounted for 15.49 billion on CPUs 6–7 and zero on CPUs 0–5. The profiler reported zero lost samples. That independently confirms that both replacement instruction paths ran on their intended clusters. The final suite uses MNN's original dot kernel. [Six-round results](../results/redmi-cache/assembly/paired.tsv) · [Individual records](../results/redmi-cache/assembly/paired) · [Runtime dispatch by cluster](../results/redmi-cache/assembly/dispatch/by-cluster.tsv)

## Charging checkpoint

The tablet reached 9% at 19:58 on November 28. Four of the nine supplemental acceptance blocks had finished. I checked all 60 requests in those blocks against the planned fixture order and timing fields. The two assembly modes produced identical captions for all 18 scenes, covering the main subject in 16/18 with five material errors in each mode. Two independent scorers gave the A76-only change 10/10 exact packed hands and 4/4 exact camera-angle hands. Its ten consecutive rocket captions took 4.905 s median end to end. [Completed blocks](../results/redmi-cache/assembly/gates) · [Run plan](../results/redmi-cache/assembly/gates-plan.json) · [Battery log](../results/redmi-cache/assembly/display-battery.tsv)

The next block starts with the dual-kernel hand suite. One response from that interrupted process is excluded. The dual-kernel hand and sustained blocks and the three same-library stock blocks account for the remaining 66 requests. The separate one-view final quality and timing comparison finished before the charging break. [Final verification](019-redmi-final-verification.md)
