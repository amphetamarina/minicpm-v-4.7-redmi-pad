# 009 — What two CPU threads actually do on the Redmi

**Status.** Kept: the two-thread native reference.
**Headline.** Native 448 on two pinned A76 cores took 6.05 s median across ten requests; eight scenes took 5.85 s at native, 3.44 s at 336 and 2.82 s at 280.
**Raw results.** [Sustained requests](../results/mnn-cpu/sustained.tsv) · [Eight scenes](../results/mnn-cpu/scenes-q8.log) · [Worker placement](../results/mnn-cpu/placement.txt)

Use the published eight-bit vision encoder and four-bit language model on CPU. Native 448 took **6.05 s** per rocket caption across ten consecutive requests. Overview 336 is a useful faster candidate for everyday photographs. Overview 280 lost important subjects on three scenes that 336 handled. Input PNGs were always 448 pixels wide.

## Latency, load and temperature

One process loaded the model, answered one warmup and then answered ten fresh requests. Two threads were restricted to cores 6–7 with the Android affinity mask `c0`. The language and vision power policies were both high. Native medians were **3.83 s encoding the image, 5.07 s to first text and 6.05 s to finish**. Complete requests ranged from 6.01 to 6.48 s. Launching a fresh process and loading weights took another 3.40 s with the operating system's file cache already populated. Peak RSS was 1,201,020 KiB (1.15 GiB). At the sampled times the big cluster reported 2.20 GHz, battery temperature went from 29.5 to 29.8 °C and Android thermal status stayed at zero. This was about 70 seconds. [Responses](../results/mnn-cpu/sustained.tsv) · [Load and peak RSS](../results/mnn-cpu/sustained.stats) · [Telemetry](../results/mnn-cpu/sustained.telemetry)

An unrestricted clean 2/2 native process took 6.08 s. With only the affinity mask added it took 6.05 s. Both reproduce the earlier 6.03 s result at 2/8. The earlier 6.92 s result used six workers. Pinning and requesting high power gave no consistent latency advantage here. [Unrestricted](../results/mnn-cpu/native-normal.tsv) · [Pinned](../results/mnn-cpu/native-pinned.tsv) · [Original settings](008-mnn.md)

## Worker placement and kernels

During warm vision requests at overview 280, both 2/2 and 2/8 showed two workers above 1% of sampled CPU time. Every vision sample landed on cores 6–7 in both runs. Both 4/4 and 4/8 showed four workers, with approximately 54% of samples on cores 0–5. The 8/8 run showed eight workers. The vision override had no observed effect here. The frontend reads it and the executor looks up a cached runtime by backend type. These measurements apply to this CPU deployment. [Phase-filtered worker samples](../results/mnn-cpu/placement.txt) · [Runtime lookup](https://github.com/alibaba/MNN/blob/3.6.2/express/Executor.cpp) · [Vision configuration](https://github.com/alibaba/MNN/blob/3.6.2/transformers/llm/engine/src/omni.cpp)

The four-thread slowdown is consistent with load imbalance. A separate warm vision sample found `sched_yield` in 1/866 samples with two threads, 136/1,770 with four and 222/2,751 with eight. A CPU sample counts where a worker ran. It cannot measure the work given to each worker or time asleep. MNN already selects an equal or capacity-weighted partition according to the operator and arithmetic intensity. Its default little-core rate is 50. The observed latency ratio alone cannot identify a 3:1 speed ratio. [CPU partitioning](https://github.com/alibaba/MNN/blob/3.6.2/source/backend/cpu/CPUBackend.cpp) · [Convolution scheduling](https://github.com/alibaba/MNN/blob/3.6.2/source/backend/cpu/compute/ConvInt8TiledExecutor.cpp)

We separated image encoding from language prefill and decoding with monotonic timestamps and sampled each phase on the two A76s. Matching instruction bytes from the SDK with independently assembled MNN 3.6.2 source identified these hot kernels:

| Phase | SDK address | Source kernel | Work |
|---|---:|---|---|
| Vision | 0x24c850 | MNNGemmInt8AddBiasScale_ARMV82_Unit_FP16 | Loads plus signed 8-bit dot products |
| Vision | 0x24904c | MNNPackedMatMulFP16 | Half-precision multiply-add |
| Language | 0x24e93c and 0x24dd30 | MNNGemmInt8AddBiasScale_ARMV82_w4_Unit_FP16 | Unpack four-bit weights and perform dot products |

Six reported addresses in the first vision loop account for 46.4% of sampled native vision cycles. Native vision retired 1.85 instructions per cycle with 37.8 backend-stall events per 100 cycles. At overview 280 the values were 1.91 and 35.9. The read-miss event times an assumed 64 bytes per line gave 4.18 and 4.59 GB/s. A separate two-A76 read of a 128 MiB array sustained 13.90 GB/s of logical data. The counters and read loop measure different traffic. They show load and arithmetic costs together, with insufficient evidence to declare either peak DRAM bandwidth or pure arithmetic throughput the limit. [Native vision](../results/mnn-cpu/sample-native-vision.txt) · [Native language](../results/mnn-cpu/sample-native-language.txt) · [280 vision](../results/mnn-cpu/sample-280-vision.txt) · [280 language](../results/mnn-cpu/sample-280-language.txt) · [Assembly matches](../results/mnn-cpu/kernel-matches.tsv) · [Read control](../results/mnn-cpu/read-bandwidth.tsv)

## Eight photographs

Each scene got one caption per size using the same two-thread pinned configuration, greedy prompt and PNG. We rotated size order and used a fresh process for each image. The table records visible facts, with the caption time including image encoding and generation and excluding load. A correct central subject can still come with an invented detail.

| Scene | Native 448 | Overview 336 | Overview 280 |
|---|---|---|---|
| Rocket on launch pad | Rocket and towers | Rocket and towers | Rocket and supports |
| One photographer at a tripod | Calls camera a telescope | Camera, invents a second man | Calls camera a telescope |
| Grace Hopper in uniform | Navy uniform, flag and cap | Uniform, glasses and hat | Uniform and flag |
| Printed page | Reads topic, invents a histogram | Generic block of text | Generic block of text |
| Astronaut in orange suit | Astronaut, helmet and flag | Astronaut, misdescribes helmets | Life vest and airship |
| Distant galaxies | Galaxies and stars | Recognizes a star field | Grid of lights |
| Cup on red saucer | Cup, saucer and spoon | Cup, saucer and spoon | Cup and plate, wrong color and spoon count |
| One parked motorcycle | Motorcycle in cluttered garage | Motorcycle in storage | Multiple motorcycles on display |
| **Median across scenes** | **5.85 s** | **3.44 s** | **2.82 s** |

Native spent 13.84 s on the portrait and used 217 prompt tokens, compared with 54 tokens at 280. Native 448 can add views according to the input shape. This set includes a document, small distant subjects, a portrait and clutter. It is too small to estimate accuracy in production. [All 24 captions and times](../results/mnn-cpu/scenes-q8.log) · [Input hashes](../results/mnn-cpu/scene-images.sha256)

## Other CPU settings

With two pinned workers, low precision and low memory, native attention modes 0, 8 and 9 took 6.19, 6.11 and 6.08 s. Three responses per setting cannot resolve those small differences. `quant_qkv` is the deprecated alias read when `attention_mode` is absent. Normal precision took 7.39 s. High memory took 10.14 s. For chat prefix caching we used the conversation API, reusable KV, and a previous rocket exchange followed by a new coffee image. The second reply took 6.09 s with caching off and 6.12 s with caching on. It used 158 prompt tokens both ways and recognized the coffee. This particular conversation gained no measurable reuse. [Runtime switches and raw logs](../results/mnn-cpu) · [Chat API implementation](https://github.com/alibaba/MNN/blob/3.6.2/transformers/llm/engine/src/llm.cpp)

## Reproduce

Start in the SDK work directory from [experiment 008](008-mnn.md) with its environment variables. The handset scripts expect the runner to be named `cpu-caption`.

```bash
adb push caption "$device/cpu-caption"
for size in native 336 280; do
    flags=()
    if [[ $size != native ]]; then flags=(--overview "$size"); fi
    python3 "$repo/experiments/mnn/configure.py" model cpu --threads 2 --power high "${flags[@]}"
done
for threads in 2 4 8; do
    python3 "$repo/experiments/mnn/configure.py" model cpu --threads "$threads" --overview 280
    python3 "$repo/experiments/mnn/configure.py" model cpu --threads "$threads" --overview 280 --vision-threads 8
done
adb push model/bench-cpu-*.json model/metadata-cpu-*.json "$device/model/"
python3 "$repo/experiments/mnn/scenes.py" scenes
adb push scenes "$device/"
adb push "$repo"/experiments/mnn/{scene-run,sustain,profile,placement}.sh "$device/"
adb shell "cd $device && sh sustain.sh model/bench-cpu-2-native-high-power.json $device/rocket.png sustained"
adb shell "cd $device && sh profile.sh model/bench-cpu-2-native-high-power.json sample-native"
adb shell "cd $device && sh profile.sh model/bench-cpu-2-280-high-power.json sample-280"
adb shell "cd $device && sh placement.sh"
adb shell "cd $device && sh scene-run.sh"
```

For knob trials use `configure.py --precision normal`, `--memory high` or `--attention-mode 0|8|9` on the native two-thread high-power config. For the chat experiment, build `chat-prefix.cpp` with the same NDK flags as `caption.cpp`. Generate both `--chat-cache on` and `--chat-cache off` configs at 336. Invoke `taskset c0 ./chat-prefix CONFIG ABSOLUTE_ROCKET_PNG ABSOLUTE_COFFEE_PNG` on the tablet with the SDK library path. For the bandwidth control, compile `read-bandwidth.cpp` with the same target and run `taskset c0 ./read-bandwidth`. To identify assembly, compile the ARMv8.2 GEMM and packed FP16 assembly candidates from the tagged MNN source with `-march=armv8.2-a+dotprod+fp16`. Give the SDK's arm64 libMNN.so and those object files to `match-kernels.py`.
