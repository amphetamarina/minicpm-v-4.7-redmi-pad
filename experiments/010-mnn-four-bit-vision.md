# 010 — Does four-bit vision improve latency at the same resolution?

**Status.** Discarded: four-bit vision regressed.
**Headline.** Four-bit vision reduced external weights by 46% but slowed native vision from 3.83 to 4.23 s and lost scene details.
**Raw results.** [Four-bit log](../results/mnn-cpu/q4-native.log) · [Eight-bit control](../results/mnn-cpu/sustained.tsv) · [Numeric checks](../results/mnn-cpu/q4-values.tsv)

**Keep the published eight-bit vision encoder.** Converting the 171 visual convolution and linear matrices to four bits reduced the external weights from 591,096,650 to 319,969,274 bytes (46%). On two pinned A76 cores with the native 448 planner, warm visual encoding increased from 3.83 to 4.23 s. The complete rocket caption went from 6.05 to 6.53 s. The new caption called the rocket a tower. [Four-bit timings and captions](../results/mnn-cpu/q4-native.log) · [Eight-bit control](../results/mnn-cpu/sustained.tsv)

Each of the eight scene photos was run at native, 336 and 280 with each encoder. Four-bit native recovered the photographer and camera, but described Grace Hopper as a man and lost the rocket. At 336 it described the astronaut's helmet as a brain-like accessory. At 280 it described the coffee cup as a diagram and the motorcycle as a grid. These results apply to this blockwise min/max export. A calibrated quantizer could behave differently. [All four-bit captions](../results/mnn-cpu/scenes-q4.log) · [Eight-bit captions on the same photos](../results/mnn-cpu/scenes-q8.log)

## What changed

We started from the original pinned BF16 weights and matched each matrix to the published graph using its dimensions and full bias vector. All 171 matches were unique. On the tablet, we mapped each group's min and max to 16 codes, preserved the publisher's group widths, rewrote the graph offsets, and copied other tensors and the language weights unchanged. Six independently decoded groups from three matrices stayed within half a quantization step of their BF16 values. The grouped 4-bit path trades smaller loads for unpacking and per-group arithmetic. The application timing determines whether that trade works. [Numeric checks](../results/mnn-cpu/q4-values.tsv) · [Resulting file hashes](../results/mnn-cpu/q4-model.txt) · [Original BF16 revision](https://huggingface.co/openbmb/MiniCPM-V-4.7-1B/tree/379f120c2ff3588e6e06559ec6b9ec15cc05114e)

## Reproduce

From the SDK working directory in [experiment 008](008-mnn.md), use a host C++17 compiler for the graph metadata and the Android NDK for the on-device weight conversion. The script downloads 1.10 GB of BF16 vision data and verifies its hash. Allow roughly 2 GB of additional free space on each device.

```bash
src=MNN-3.6.2
tar -xzf source.tar.gz "$src/schema/current" "$src/3rd_party/flatbuffers/include"
q="$repo/experiments/mnn/vision-q4"
mkdir -p q4
c++ -O0 -std=c++17 -I"$src/schema/current" -I"$src/3rd_party/flatbuffers/include" "$q/graph.cpp" -o q4/graph
q4/graph model/visual.mnn q4/visual-q4.mnn > q4/layout
python3 "$q/prepare.py" q4 model/visual.mnn.weight
"$ndkbin/clang++" --target=aarch64-linux-android28 -std=c++17 -O2 "$q/weights.cpp" -o q4/weights
adb push q4/{vision.bf16,weights,plan} "$device/"
adb push q4/visual-q4.mnn "$device/model/"
adb shell "cd $device && chmod 700 weights && LD_LIBRARY_PATH=./lib ./weights model/visual.mnn.weight vision.bf16 plan model/visual-q4.mnn.weight.tmp && mv model/visual-q4.mnn.weight.tmp model/visual-q4.mnn.weight"
python3 "$q/check.py" q4 "$device/model/visual-q4.mnn.weight"
for size in native 336 280; do
    flags=()
    if [[ $size != native ]]; then flags=(--overview "$size"); fi
    python3 "$repo/experiments/mnn/configure.py" model cpu --threads 2 --power high --q4-vision "${flags[@]}"
done
adb push model/*-q4.json "$device/model/"
adb shell "cd $device && LD_LIBRARY_PATH=./lib taskset c0 ./cpu-caption model/bench-cpu-2-native-high-power-q4.json $device/rocket.png"
adb shell "cd $device && sh scene-run.sh q4"
```
