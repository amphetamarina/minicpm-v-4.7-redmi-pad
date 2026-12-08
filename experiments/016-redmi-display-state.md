# 016 — The display changes Redmi inference speed

**Status.** Kept: display state explains the historical timing gap.
**Headline.** With the same SDK binary, display off changed the request median from 6.08 to 7.56 s while the big cluster still reported 2.20 GHz.
**Raw results.** [Summary](../results/redmi-cache/power/summary.tsv) · [Raw power records](../results/redmi-cache/power)

The Redmi Pad 2 reproduced the earlier timing gap with the same installed SDK, caption executable, rocket PNG, prompt and CPU affinity. Switching display state and its USB stay-awake policy was enough to move the median from 6.08 to 7.56 seconds. Each of the twelve measured requests returned the same 26-token caption.

| Display | Requests | Caption median | Vision median | Milliseconds per token after first text | Big CPU at 2.20 GHz during vision |
|---|---:|---:|---:|---:|---:|
| On | 6 | 6.084 s | 3.865 s | 39.29 | 93/93 samples |
| Off | 6 | 7.563 s | 4.677 s | 54.64 | 112/112 samples |

The display-off condition was 24.3% slower end to end. CPU 6's policy also reported 2.20 GHz in all 24 awake and all 34 asleep decode samples. The clocks are instantaneous sysfs readings taken every 250 ms. The Android shell could not read the MediaTek DVFS controller's frequency. Display state explains the change under these test conditions. Effective core frequency, memory frequency, interconnect policy and memory bandwidth are distinct measurements. The data do not identify which hardware mechanism produced the slowdown. [Per-request measurements and active-clock counts](../results/redmi-cache/power/summary.tsv) · [Raw clocks, captions, system state and binary hashes](../results/redmi-cache/power)

## Why the earlier logs looked different

Experiment 009 sampled throughout the process. Its big cluster reported 2.20 GHz in 58/58 samples. The little cluster reported 2.00 GHz in 53/58. The experiment 015 two-worker source control read the clock **after** each reply. Eight of ten readings were 1.5–1.6 GHz and all ten little-cluster readings were 0.50 GHz. These different sampling windows cannot establish a drop in active big-core frequency. The original SDK comparison also used different frontends. Experiment 009 ran cpu-caption with the published libllm; experiment 014’s sdk2 used study-reader with the same SDK CPU backend and the natural-grammar libllm. The display crossover holds the frontend fixed. [Loaded SDK-control libraries](../results/redmi-scheduling/runtime-maps/sdk2.txt)

The counters also came from different runtime builds. The rise from 37.76 to 48.39 backend stall events per 100 cycles is real, with 9.85 billion more sampled-period stall cycles summed over three image windows. The event does not uniquely identify memory clock or traffic. [Experiment 009 telemetry](../results/mnn-cpu/sustained.telemetry) · [Post-request telemetry](../results/redmi-cache/blocking/gates/002-source2-sustained.jsonl) · [Earlier SDK counters](../results/redmi-cache/profile/earlier-sdk-counters.txt) · [Later source counters](../results/redmi-cache/profile/reference-counters.txt)

## Reproduction

Start with the experiment 009 SDK, cpu-caption executable and two-core high-power configuration installed. The script runs four separate processes in on, off, off, on order. Each excludes the first request and measures three more. It checks Android wakefulness before and after each block, records the display and charging state, and restores the previous stay-awake setting and wakefulness on exit. The tablet was on USB at 20–21% with OS thermal status zero. The decode metric divides the time from first emitted text to the end by the 25 remaining token intervals.

```sh
"$ndkbin/clang" --target=aarch64-linux-android28 -O2 \
  experiments/mnn/redmi/profile/clock-sample.c -o clock-sample
adb push clock-sample /data/local/tmp/poker-mnn/clock-sample
adb shell chmod 700 /data/local/tmp/poker-mnn/clock-sample
bash experiments/mnn/redmi/profile/display-crossover.sh "$out"
python3 experiments/mnn/redmi/profile/display-report.py "$out"
```

For a speed comparison, record the actual display state and include a same-session control. Keep slow repetitions in the results. A 38 ms/token admission cutoff would exclude genuine measurements, and a 2.20 GHz requirement alone admits both observed regimes.
